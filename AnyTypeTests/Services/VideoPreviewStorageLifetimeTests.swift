import XCTest
import Foundation
import UIKit
import AVFoundation
import CoreVideo
import Cache

#if ORIGINAL_VIDEO_PREVIEW_COMPONENT
@testable import OriginalVideoPreviewComponent
#else
@testable import Anytype
#endif

final class VideoPreviewStorageLifetimeTests: XCTestCase {
    private typealias Key = VideoPreviewStorage.StorageKey

    func testRealCacheRemovalPositiveControlReleasesNativeImage() async throws {
        try await withFixture { fixture in
            let key = Key(url: fixture.url("control.mov"), size: CGSize(width: 16, height: 8))
            let weak = try autoreleasepool { () -> WeakImage in
                let image = try nativeImage(red: 220, green: 10, blue: 10)
                try fixture.cache.setObject(image, forKey: key)
                return WeakImage(image)
            }
            XCTAssertNotNil(weak.value)
            try autoreleasepool { try fixture.cache.removeAll() }
            XCTAssertNil(weak.value, "The real Cache control must release an evicted native UIImage.")
        }
    }

    func testClearedOriginalCacheDoesNotRetainCompletedTaskImage() async throws {
        try await withFixture { fixture in
            let url = try await fixture.movie("red.mov", red: 220, green: 10, blue: 10, test: self)
            let weak = try await weakPreview(fixture.service, url: url, size: CGSize(width: 32, height: 16))
            XCTAssertNotNil(weak.value, "The real cache owns the completed preview before eviction.")
            try autoreleasepool { try fixture.cache.removeAll() }
            XCTAssertNil(weak.value, "A completed preview Task must not retain the image after real cache removal.")
        }
    }

    func testClearedOriginalCacheRegeneratesReplacedMovie() async throws {
        try await withFixture { fixture in
            let url = try await fixture.movie("replace.mov", red: 220, green: 10, blue: 10, test: self)
            let first = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            let red = try centerPixel(first)
            XCTAssertGreaterThan(Int(red[0]), Int(red[1]) + 80)

            try fixture.cache.removeAll()
            try FileManager.default.removeItem(at: url)
            let replacement = try await fixture.movie("replace.mov", red: 10, green: 220, blue: 10, test: self)
            XCTAssertEqual(url, replacement)
            let second = try await fixture.service.preview(url: replacement, size: CGSize(width: 32, height: 16))
            let green = try centerPixel(second)
            XCTAssertGreaterThan(Int(green[1]), Int(green[0]) + 80)
            XCTAssertFalse(first === second, "The old completed task must not override actual cache eviction.")
        }
    }

    func testClearedOriginalCacheDoesNotHideDeletedSource() async throws {
        try await withFixture { fixture in
            let url = try await fixture.movie("delete.mov", red: 220, green: 10, blue: 10, test: self)
            _ = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            try fixture.cache.removeAll()
            try FileManager.default.removeItem(at: url)

            var threw = false
            do {
                _ = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            } catch {
                threw = true
            }
            XCTAssertTrue(threw, "After actual cache removal, the original decoder must observe the missing source.")
        }
    }

    func testOriginalCacheHitStillWorksAfterSourceRemoval() async throws {
        try await withFixture { fixture in
            let url = try await fixture.movie("cached.mov", red: 10, green: 220, blue: 10, test: self)
            let first = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            try FileManager.default.removeItem(at: url)
            let second = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            XCTAssertTrue(first === second, "Normal original in-memory Cache hits must remain intact.")
            let pixel = try centerPixel(second)
            XCTAssertGreaterThan(Int(pixel[1]), Int(pixel[0]) + 80)
            XCTAssertEqual(fixture.cacheWrites.value, 1)
        }
    }

    func testConcurrentSameKeyRequestsUseOneOriginalCachedPreview() async throws {
        try await withFixture { fixture in
            let url = try await fixture.movie("concurrent.mov", red: 220, green: 10, blue: 10, test: self)
            let service = fixture.service
            let results = try await withThrowingTaskGroup(of: PreviewObservation.self) { group in
                for _ in 0..<32 {
                    group.addTask {
                        let image = try await service.preview(url: url, size: CGSize(width: 32, height: 16))
                        return PreviewObservation(image: image, wasCancelled: Task.isCancelled)
                    }
                }
                var result = [PreviewObservation]()
                for try await item in group { result.append(item) }
                return result
            }
            XCTAssertEqual(results.count, 32)
            let first = try XCTUnwrap(results.first?.image)
            XCTAssertTrue(results.allSatisfy { $0.image === first })
            XCTAssertTrue(results.allSatisfy { !$0.wasCancelled })
            XCTAssertEqual(fixture.cacheWrites.value, 1)
            let pixel = try centerPixel(first)
            XCTAssertGreaterThan(Int(pixel[0]), Int(pixel[1]) + 80)
        }
    }

    func testDistinctURLsAndSizesReleaseTheirCompletedResultsAfterEviction() async throws {
        try await withFixture { fixture in
            let red = try await fixture.movie("red.mov", red: 220, green: 10, blue: 10, test: self)
            let green = try await fixture.movie("green.mov", red: 10, green: 220, blue: 10, test: self)
            var images = [WeakImage]()
            for url in [red, green] {
                for size in [CGSize(width: 32, height: 16), CGSize(width: 16, height: 8)] {
                    let weak = try await weakPreview(fixture.service, url: url, size: size)
                    XCTAssertNotNil(weak.value)
                    XCTAssertLessThanOrEqual(try XCTUnwrap(weak.value?.cgImage).width, Int(size.width))
                    XCTAssertLessThanOrEqual(try XCTUnwrap(weak.value?.cgImage).height, Int(size.height))
                    images.append(weak)
                }
            }
            XCTAssertEqual(fixture.cacheWrites.value, 4)
            try autoreleasepool { try fixture.cache.removeAll() }
            XCTAssertTrue(images.allSatisfy { $0.value == nil }, "Every distinct completed-task result must be releasable.")
        }
    }

    func testMissingMovieFailureCanRetryWhenRealFileAppears() async throws {
        try await withFixture { fixture in
            let url = fixture.url("retry.mov")
            var threw = false
            do {
                _ = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            } catch {
                threw = true
            }
            XCTAssertTrue(threw)
            XCTAssertEqual(fixture.cacheWrites.value, 0)

            _ = try await fixture.movie("retry.mov", red: 10, green: 220, blue: 10, test: self)
            let image = try await fixture.service.preview(url: url, size: CGSize(width: 32, height: 16))
            let pixel = try centerPixel(image)
            XCTAssertGreaterThan(Int(pixel[1]), Int(pixel[0]) + 80)
            XCTAssertEqual(fixture.cacheWrites.value, 1)
        }
    }

    func testNilOriginalCacheDoesNotHideReplacedMovie() async throws {
        try await withFixture { fixture in
            let service = VideoPreviewStorage(storage: nil)
            let url = try await fixture.movie("uncached.mov", red: 220, green: 10, blue: 10, test: self)
            let first = try await service.preview(url: url, size: CGSize(width: 32, height: 16))
            let red = try centerPixel(first)
            XCTAssertGreaterThan(Int(red[0]), Int(red[1]) + 80)
            try FileManager.default.removeItem(at: url)
            _ = try await fixture.movie("uncached.mov", red: 10, green: 220, blue: 10, test: self)
            let second = try await service.preview(url: url, size: CGSize(width: 32, height: 16))
            let green = try centerPixel(second)
            XCTAssertGreaterThan(Int(green[1]), Int(green[0]) + 80)
            XCTAssertFalse(first === second)
        }
    }

    func testCancelledCallerDoesNotChangeOtherCallersOriginalPreview() async throws {
        try await withFixture { fixture in
            let url = try await fixture.movie("cancelled.mov", red: 220, green: 10, blue: 10, test: self)
            let service = fixture.service
            let observations = try await withThrowingTaskGroup(of: PreviewObservation.self) { group in
                for index in 0..<16 {
                    group.addTask {
                        if index == 0 { withUnsafeCurrentTask { $0?.cancel() } }
                        let cancelled = Task.isCancelled
                        let image = try await service.preview(url: url, size: CGSize(width: 32, height: 16))
                        return PreviewObservation(image: image, wasCancelled: cancelled)
                    }
                }
                var result = [PreviewObservation]()
                for try await item in group { result.append(item) }
                return result
            }
            XCTAssertEqual(observations.count, 16)
            XCTAssertEqual(observations.filter(\.wasCancelled).count, 1)
            let first = try XCTUnwrap(observations.first?.image)
            XCTAssertTrue(observations.allSatisfy { $0.image === first })
            XCTAssertEqual(fixture.cacheWrites.value, 1)
            // The existing decoder does not check caller cancellation. This records
            // that original boundary, not newly invented prompt cancellation.
        }
    }

    private func withFixture(_ body: (Fixture) async throws -> Void) async throws {
        guard testRun != nil else { throw FixtureError.missingTestRun }
        let fixture = try Fixture()
        do {
            try await body(fixture)
            guard fixture.writers.allSatisfy(\.drained) else {
                XCTFail("Actual movie writer completion and serial callback drain were not both observed.")
                fixture.retain(reason: "writer drain incomplete", test: self)
                return
            }
            // XCTest may publish an async assertion to its run after this
            // checkpoint. Always retain this bounded fixture after real drain;
            // the native evidence collector owns any later audited retirement.
            fixture.retain(reason: "completed and drained; retained for bounded native audit", test: self)
        } catch {
            fixture.retain(reason: String(describing: error), test: self)
            throw error
        }
    }

    @inline(never)
    private func weakPreview(_ service: VideoPreviewStorage, url: URL, size: CGSize) async throws -> WeakImage {
        let image = try await service.preview(url: url, size: size)
        return WeakImage(image)
    }

    private final class WeakImage {
        weak var value: UIImage?
        init(_ value: UIImage) { self.value = value }
    }

    private struct PreviewObservation: @unchecked Sendable {
        let image: UIImage
        let wasCancelled: Bool
    }

    private final class Counter: @unchecked Sendable {
        private let lock = NSLock()
        private var count = 0
        var value: Int { lock.lock(); defer { lock.unlock() }; return count }
        func increment() { lock.lock(); count += 1; lock.unlock() }
    }

    private final class Fixture {
        let root: URL
        let marker: Data
        let cache: Storage<Key, UIImage>
        let service: VideoPreviewStorage
        let cacheWrites = Counter()
        var writers = [MovieWriter]()
        private var token: ObservationToken?

        init() throws {
            let id = UUID().uuidString
            root = FileManager.default.temporaryDirectory.appendingPathComponent("VideoPreviewLifetime-\(id)", isDirectory: true)
            marker = Data(id.utf8)
            try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
            try marker.write(to: root.appendingPathComponent("owner"))
            cache = try Storage(
                diskConfig: DiskConfig(name: "previews", maxSize: 30 * 1024 * 1024, directory: root),
                memoryConfig: MemoryConfig(expiry: .never, countLimit: 100, totalCostLimit: 300),
                fileManager: .default,
                transformer: TransformerFactory.forImage()
            )
            service = VideoPreviewStorage(storage: cache)
            token = cache.addStorageObserver(cacheWrites) { counter, _, change in
                if case .add = change { counter.increment() }
            }
        }

        func url(_ name: String) -> URL { root.appendingPathComponent(name) }

        func movie(_ name: String, red: UInt8, green: UInt8, blue: UInt8, test: XCTestCase) async throws -> URL {
            let output = url(name)
            guard !FileManager.default.fileExists(atPath: output.path) else {
                throw CocoaError(.fileWriteFileExists)
            }
            let writer = try MovieWriter(output: output, red: red, green: green, blue: blue)
            writers.append(writer)
            writer.start()
            await test.fulfillment(of: [writer.finished], timeout: 20)
            guard writer.terminal else { throw FixtureError.writerTimeout }
            let fence = XCTestExpectation(description: "Actual movie submission queue drained after native completion")
            let returned = Counter()
            writer.queue.async { returned.increment(); fence.fulfill() }
            await test.fulfillment(of: [fence], timeout: 5)
            guard returned.value == 1 else { throw FixtureError.writerTimeout }
            guard writer.terminal, writer.succeeded else { throw FixtureError.writerFailed(writer.errorText) }
            writer.markDrained()
            let bytes = try Data(contentsOf: output)
            guard !bytes.isEmpty else { throw FixtureError.emptyMovie }
            let attachment = XCTAttachment(data: bytes, uniformTypeIdentifier: "com.apple.quicktime-movie")
            attachment.name = name
            attachment.lifetime = .keepAlways
            test.add(attachment)
            return output
        }

        func retain(reason: String, test: XCTestCase) {
            let attachment = XCTAttachment(string: "Retained owned video-preview fixture at \(root.path)\n\(reason)")
            attachment.lifetime = .keepAlways
            test.add(attachment)
            if (try? Data(contentsOf: root.appendingPathComponent("owner"))) == marker {
                try? Data(reason.utf8).write(to: root.appendingPathComponent("failure.txt"), options: .atomic)
            }
        }

        func removeOwnedFiles() throws {
            guard writers.allSatisfy(\.drained),
                  try Data(contentsOf: root.appendingPathComponent("owner")) == marker,
                  root.resolvingSymlinksInPath().deletingLastPathComponent() == FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
            else { throw FixtureError.ownershipOrDrain }
            token = nil
            try cache.removeAll()
            try FileManager.default.removeItem(at: root)
        }
    }

    private enum FixtureError: Error {
        case missingTestRun
        case writerSetup
        case writerTimeout
        case writerFailed(String)
        case emptyMovie
        case pixelBuffer
        case image
        case ownershipOrDrain
    }

    private final class MovieWriter: @unchecked Sendable {
        let queue = DispatchQueue(label: "VideoPreviewLifetime.NativeMovie.\(UUID().uuidString)")
        let finished = XCTestExpectation(description: "Original AVAssetWriter finished")
        private let writer: AVAssetWriter
        private let input: AVAssetWriterInput
        private let adaptor: AVAssetWriterInputPixelBufferAdaptor
        private let buffer: CVPixelBuffer
        private let lock = NSLock()
        private var result: (terminal: Bool, succeeded: Bool, error: String, drained: Bool) = (false, false, "", false)
        private var frame = 0
        private var ending = false

        var terminal: Bool { lock.lock(); defer { lock.unlock() }; return result.terminal }
        var succeeded: Bool { lock.lock(); defer { lock.unlock() }; return result.succeeded }
        var errorText: String { lock.lock(); defer { lock.unlock() }; return result.error }
        var drained: Bool { lock.lock(); defer { lock.unlock() }; return result.drained }

        init(output: URL, red: UInt8, green: UInt8, blue: UInt8) throws {
            writer = try AVAssetWriter(outputURL: output, fileType: .mov)
            let settings: [String: Any] = [
                AVVideoCodecKey: AVVideoCodecType.h264,
                AVVideoWidthKey: 64,
                AVVideoHeightKey: 32
            ]
            guard writer.canApply(outputSettings: settings, forMediaType: .video) else { throw FixtureError.writerSetup }
            input = AVAssetWriterInput(mediaType: .video, outputSettings: settings)
            input.expectsMediaDataInRealTime = false
            adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: nil)
            guard writer.canAdd(input) else { throw FixtureError.writerSetup }
            writer.add(input)
            var created: CVPixelBuffer?
            guard CVPixelBufferCreate(kCFAllocatorDefault, 64, 32, kCVPixelFormatType_32BGRA, nil, &created) == kCVReturnSuccess,
                  let created else { throw FixtureError.pixelBuffer }
            buffer = created
            guard CVPixelBufferLockBaseAddress(buffer, []) == kCVReturnSuccess else { throw FixtureError.pixelBuffer }
            defer { CVPixelBufferUnlockBaseAddress(buffer, []) }
            guard let base = CVPixelBufferGetBaseAddress(buffer) else { throw FixtureError.pixelBuffer }
            let stride = CVPixelBufferGetBytesPerRow(buffer)
            let bytes = base.assumingMemoryBound(to: UInt8.self)
            for y in 0..<32 {
                for x in 0..<64 {
                    let offset = y * stride + x * 4
                    bytes[offset] = blue
                    bytes[offset + 1] = green
                    bytes[offset + 2] = red
                    bytes[offset + 3] = 255
                }
            }
        }

        func start() {
            queue.async { [self] in
                guard writer.startWriting() else {
                    complete(success: false)
                    return
                }
                writer.startSession(atSourceTime: .zero)
                input.requestMediaDataWhenReady(on: queue) { [weak self] in self?.pump() }
            }
        }

        private func pump() {
            dispatchPrecondition(condition: .onQueue(queue))
            guard !ending else { return }
            while input.isReadyForMoreMediaData, frame < 2 {
                guard adaptor.append(buffer, withPresentationTime: CMTime(value: Int64(frame), timescale: 30)) else {
                    ending = true
                    // Original header prohibits cancellation concurrent with append.
                    // This runs on the same serial queue after append has returned.
                    writer.cancelWriting()
                    complete(success: false)
                    return
                }
                frame += 1
            }
            guard frame == 2 else { return }
            ending = true
            input.markAsFinished()
            writer.endSession(atSourceTime: CMTime(value: 2, timescale: 30))
            // The supported original callback begins after native file writing
            // has finished, failed or been cancelled. Every append above has
            // already returned on this serial submission queue.
            writer.finishWriting { [self] in
                complete(success: writer.status == .completed)
            }
        }

        private func complete(success: Bool) {
            lock.lock()
            result = (true, success, writer.error.map { String(describing: $0) } ?? String(describing: writer.status), false)
            lock.unlock()
            finished.fulfill()
        }

        func markDrained() {
            lock.lock()
            result.drained = result.terminal && result.succeeded
            lock.unlock()
        }
    }

    private func nativeImage(red: UInt8, green: UInt8, blue: UInt8) throws -> UIImage {
        var bytes = [red, green, blue, 255]
        return try bytes.withUnsafeMutableBytes { raw in
            guard let color = CGColorSpace(name: CGColorSpace.sRGB),
                  let context = CGContext(data: raw.baseAddress, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4,
                                          space: color, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue),
                  let image = context.makeImage()
            else { throw FixtureError.image }
            return UIImage(cgImage: image)
        }
    }

    private func centerPixel(_ image: UIImage) throws -> [UInt8] {
        guard let cg = image.cgImage, cg.width > 0, cg.height > 0,
              let color = CGColorSpace(name: CGColorSpace.sRGB)
        else { throw FixtureError.image }
        var bytes = [UInt8](repeating: 0, count: cg.width * cg.height * 4)
        try bytes.withUnsafeMutableBytes { raw in
            guard let context = CGContext(data: raw.baseAddress, width: cg.width, height: cg.height, bitsPerComponent: 8,
                                          bytesPerRow: cg.width * 4, space: color,
                                          bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
            else { throw FixtureError.image }
            context.draw(cg, in: CGRect(x: 0, y: 0, width: cg.width, height: cg.height))
        }
        let offset = (cg.height / 2 * cg.width + cg.width / 2) * 4
        return Array(bytes[offset..<(offset + 4)])
    }
}
