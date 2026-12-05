import XCTest
import UIKit
import UniformTypeIdentifiers
import AnytypeCore
import Darwin
@testable import SharedContentManager

@MainActor
final class SharedItemProviderCancellationTests: XCTestCase {
    func testCancellationSettlesBeforeOriginalProviderCompletes() async throws {
        let started = expectation(description: "Native provider starts")
        let settled = expectation(description: "Cancelled await settles without callback")
        let gate = ProviderGate()
        let provider = delayedText("cancelled", gate: gate, started: started)
        let task = Task {
            defer { settled.fulfill() }
            return try await SharedItemProviderLoader.loadItem(
                from: provider.sendable(), forTypeIdentifier: UTType.plainText.identifier
            )
        }
        await fulfillment(of: [started], timeout: 5)
        task.cancel()
        await fulfillment(of: [settled], timeout: 1)
        XCTAssertFalse(gate.hasReleased)
        gate.release()
        do {
            _ = try await task.value
            XCTFail("Cancellation must settle the pending original provider await")
        } catch { XCTAssertTrue(error is CancellationError) }
    }

    func testPrecancelledTaskDoesNotStartNativeProvider() async throws {
        let starts = NativeLoadCount()
        let provider = NSItemProvider()
        provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
            starts.increment()
            completion(NSString(string: "must not load"), nil)
            return Progress(totalUnitCount: 1)
        }
        let task = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return try await SharedItemProviderLoader.loadItem(
                from: provider.sendable(), forTypeIdentifier: UTType.plainText.identifier
            )
        }
        do {
            _ = try await task.value
            XCTFail("Precancelled load unexpectedly succeeded")
        } catch { XCTAssertTrue(error is CancellationError) }
        XCTAssertEqual(starts.value, 0)
    }

    func testNativeProviderErrorIsPreservedWithoutReclassification() async throws {
        func failingProvider() -> NSItemProvider {
            let provider = NSItemProvider()
            provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
                completion(nil, NSError(domain: "OriginalProviderFailure", code: 734,
                    userInfo: [NSLocalizedDescriptionKey: "מקור מקורי לא זמין"]))
                return Progress(totalUnitCount: 1)
            }
            return provider
        }
        let control = await nativeItem(from: failingProvider())
        let expected = try XCTUnwrap(control.value.error as NSError?)
        do {
            _ = try await SharedItemProviderLoader.loadItem(
                from: failingProvider().sendable(), forTypeIdentifier: UTType.plainText.identifier
            )
            XCTFail("The native failure was swallowed")
        } catch {
            let actual = error as NSError
            XCTAssertEqual(actual.domain, expected.domain)
            XCTAssertEqual(actual.code, expected.code)
            XCTAssertEqual(actual.userInfo as NSDictionary, expected.userInfo as NSDictionary)
        }
    }

    func testOriginalTextAndFileURLValuesRemainExact() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let text = "שָׁלוֹם e\u{0301} 👩🏽‍💻"
        let textProvider = NSItemProvider(item: text as NSString, typeIdentifier: UTType.plainText.identifier)
        let loadedText = try await SharedItemProviderLoader.loadItem(
            from: textProvider.sendable(), forTypeIdentifier: UTType.plainText.identifier
        )
        let string = try XCTUnwrap(loadedText.value as? NSString)
        XCTAssertEqual(Data((string as String).utf8), Data(text.utf8))
        let bytes = Data([0, 1, 127, 128, 254, 255])
        let source = try fixture.source(bytes, name: "מקור e\u{0301}.bin")
        let fileProvider = NSItemProvider(item: source as NSURL, typeIdentifier: UTType.fileURL.identifier)
        let loadedFile = try await SharedItemProviderLoader.loadItem(
            from: fileProvider.sendable(), forTypeIdentifier: UTType.fileURL.identifier
        )
        let url = try XCTUnwrap(loadedFile.value as? NSURL) as URL
        XCTAssertEqual(url, source)
        XCTAssertEqual(try Data(contentsOf: url), bytes)
    }

    func testManagerCancellationCleansStagingAndReleasesImportBeforeLateFileCallback() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let previous = try await fixture.seedPrevious()
        guard case .file(let oldFile)? = previous.items.first else { return XCTFail("Missing previous file") }
        let firstSource = try fixture.source(Data("staged".utf8), name: "same.bin")
        let lateSource = try fixture.source(Data("late".utf8), name: "same.bin")
        let first = NSExtensionItem()
        first.attachments = [NSItemProvider(item: firstSource as NSURL, typeIdentifier: UTType.fileURL.identifier)]
        let started = expectation(description: "Second original item is pending after first staged")
        let settled = expectation(description: "Manager cancellation completes before late callback")
        let gate = ProviderGate()
        defer { gate.release() }
        let delayed = NSItemProvider()
        delayed.registerItem(forTypeIdentifier: UTType.fileURL.identifier) { completion, _, _ in
            guard let completion else {
                XCTFail("Original native provider supplied no completion callback")
                started.fulfill()
                return
            }
            gate.set { completion(lateSource as NSURL, nil) }
            started.fulfill()
        }
        let second = NSExtensionItem()
        second.attachments = [delayed]
        let task = Task {
            defer { settled.fulfill() }
            return try await fixture.manager.importAndSaveItems(
                items: SafeSendable(value: [first, second]), suggestedConversationId: nil
            )
        }
        await fulfillment(of: [started], timeout: 5)
        XCTAssertEqual(try fixture.allocatedFolders().count, 2)
        task.cancel()
        await fulfillment(of: [settled], timeout: 1)
        XCTAssertFalse(gate.hasReleased)
        let retained = try await fixture.manager.getSharedContent()
        XCTAssertEqual(try encoded(retained), try encoded(previous))
        XCTAssertEqual(try fixture.allocatedFolders(), [oldFile.deletingLastPathComponent()])
        XCTAssertEqual(try Data(contentsOf: oldFile), Data("previous".utf8))

        let next = NSExtensionItem()
        next.attachments = [NSItemProvider(item: "accepted after cancel" as NSString,
                                          typeIdentifier: UTType.plainText.identifier)]
        let nextContent: SharedContent
        do {
            nextContent = try await fixture.manager.importAndSaveItems(
                items: SafeSendable(value: [next]), suggestedConversationId: "next"
            )
        } catch {
            gate.release()
            _ = try? await task.value
            throw error
        }
        guard case .text(let nextText)? = nextContent.items.first else {
            gate.release()
            _ = try? await task.value
            return XCTFail("Next real import was not published")
        }
        XCTAssertEqual(nextText, "accepted after cancel")
        XCTAssertFalse(gate.hasReleased)
        gate.release()
        do {
            _ = try await task.value
            XCTFail("Cancelled manager import succeeded")
        } catch { XCTAssertTrue(error is CancellationError) }
        let final = try await fixture.manager.getSharedContent()
        XCTAssertEqual(try encoded(final), try encoded(nextContent))
        XCTAssertEqual(try fixture.allocatedFolders(), [oldFile.deletingLastPathComponent()])
        XCTAssertEqual(try Data(contentsOf: lateSource), Data("late".utf8))
    }

    func testAllSiblingAwaitsCancelWithoutAnyNativeCallback() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let startedA = expectation(description: "Provider A starts")
        let startedB = expectation(description: "Provider B starts")
        let settled = expectation(description: "Original ordered task group settles")
        let a = ProviderGate()
        let b = ProviderGate()
        let providers = [
            delayedText("first", gate: a, started: startedA),
            delayedText("second", gate: b, started: startedB)
        ]
        let task = Task {
            defer { settled.fulfill() }
            return try await fixture.importer.importData(items: SafeSendable(value: providers))
        }
        await fulfillment(of: [startedA, startedB], timeout: 5)
        task.cancel()
        await fulfillment(of: [settled], timeout: 1)
        XCTAssertFalse(a.hasReleased)
        XCTAssertFalse(b.hasReleased)
        a.release()
        b.release()
        do {
            _ = try await task.value
            XCTFail("Cancelled sibling providers returned partial success")
        } catch { XCTAssertTrue(error is CancellationError) }
        XCTAssertEqual(try fixture.allocatedFolders(), [])
    }

    func testNativeCallbackAndCancellationRaceSettlesExactlyOnce() async throws {
        let text = "רשומה e\u{0301} 👩🏽‍💻"
        let controlProvider = NSItemProvider()
        controlProvider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
            completion(NSString(string: text), nil)
            return Progress(totalUnitCount: 1)
        }
        let control = await nativeItem(from: controlProvider)
        XCTAssertNil(control.value.error)
        let originalValue = try XCTUnwrap(control.value.item as? NSObject)
        for index in 0..<24 {
            let started = expectation(description: "Provider \(index) starts")
            let settled = expectation(description: "Race \(index) settles once")
            settled.assertForOverFulfill = true
            let gate = ProviderGate()
            let provider = delayedText(text, gate: gate, started: started)
            let task = Task {
                defer { settled.fulfill() }
                return try await SharedItemProviderLoader.loadItem(
                    from: provider.sendable(), forTypeIdentifier: UTType.plainText.identifier
                )
            }
            await fulfillment(of: [started], timeout: 5)
            let cancel = Task.detached { task.cancel() }
            let callback = Task.detached { gate.release() }
            await cancel.value
            await callback.value
            await fulfillment(of: [settled], timeout: 1)
            do {
                let result = try await task.value
                XCTAssertEqual(try XCTUnwrap(result.value as? NSObject), originalValue)
            } catch { XCTAssertTrue(error is CancellationError) }
        }
    }

    private func delayedText(_ text: String, gate: ProviderGate, started: XCTestExpectation) -> NSItemProvider {
        let provider = NSItemProvider()
        provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
            gate.set { completion(NSString(string: text), nil) }
            started.fulfill()
            return Progress(totalUnitCount: 1)
        }
        return provider
    }

    private func nativeItem(from provider: NSItemProvider) async -> SafeSendable<NativeResult> {
        await withCheckedContinuation { continuation in
            provider.loadItem(forTypeIdentifier: UTType.plainText.identifier, options: nil) { item, error in
                continuation.resume(returning: SafeSendable(value: NativeResult(item: item, error: error)))
            }
        }
    }

    private struct NativeResult {
        let item: (any NSSecureCoding)?
        let error: Error?
    }

    private func encoded(_ content: SharedContent) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(content)
    }

    private final class NativeLoadCount: @unchecked Sendable {
        private let lock = NSLock()
        private var count = 0
        var value: Int { lock.lock(); defer { lock.unlock() }; return count }
        func increment() { lock.lock(); count += 1; lock.unlock() }
    }

    private final class ProviderGate: @unchecked Sendable {
        private let lock = NSLock()
        private var action: (@Sendable () -> Void)?
        private var released = false
        var hasReleased: Bool { lock.lock(); defer { lock.unlock() }; return released }
        func set(_ action: @escaping @Sendable () -> Void) {
            lock.lock()
            if released { lock.unlock(); action() }
            else { self.action = action; lock.unlock() }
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
            guard let path = realpath(FileManager.default.temporaryDirectory.path, nil) else {
                throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
            }
            defer { free(path) }
            root = URL(fileURLWithFileSystemRepresentation: path, isDirectory: true, relativeTo: nil)
                .appendingPathComponent("OriginalShareCancellationTests-\(id)")
            group = root.appendingPathComponent("AppGroup")
            cache = group.appendingPathComponent("Library/Caches/SharedContent")
            suite = "OriginalShareCancellationTests.\(id)"
            try FileManager.default.createDirectory(at: group, withIntermediateDirectories: true)
            storage = SharedFileStorage(groupContainerURL: group)
            importer = SharedContentImporter(sharedFileStorage: storage)
            manager = SharedContentManager(sharedFileStorage: storage,
                sharedContentImporter: importer, suiteName: suite)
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
