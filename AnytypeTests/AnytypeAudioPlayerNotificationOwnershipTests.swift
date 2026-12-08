import AVFoundation
import Foundation
import XCTest
@testable import Anytype

/// Uses the original player and NotificationCenter with real local AVPlayerItems.
/// These tests do not replace the player, its observer, or the App test host.
@MainActor
final class AnytypeAudioPlayerNotificationOwnershipTests: XCTestCase {
    func testCurrentItemEndKeepsOriginalSeekAndDelegateBehavior() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let item = fixture.makeItem()
        try await fixture.install(item, delegate: fixture.recorder)
        try await fixture.position(at: 0.5)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: item)
        await fixture.drainOriginalMainDelivery()
        try await fixture.waitForTime(0)

        XCTAssertTrue(fixture.player.audioPlayer.currentItem === item)
        XCTAssertEqual(fixture.recorder.endCalls, 1)
        XCTAssertEqual(fixture.recorder.endDeliveryOnMain, [true])
    }

    func testDifferentItemWithSameAssetDoesNotEndCurrentAudio() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let current = fixture.makeItem()
        let foreign = fixture.makeItem()
        let foreignPlayer = AVPlayer(playerItem: foreign)
        defer { foreignPlayer.replaceCurrentItem(with: nil) }
        try await fixture.install(current, delegate: fixture.recorder)
        try await fixture.position(at: 0.5)
        XCTAssertFalse(current === foreign)
        XCTAssertEqual((current.asset as? AVURLAsset)?.url, (foreign.asset as? AVURLAsset)?.url)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: foreign)
        await fixture.drainOriginalMainDelivery()

        XCTAssertEqual(fixture.recorder.endCalls, 0)
        XCTAssertTrue(fixture.player.audioPlayer.currentItem === current)
        fixture.assertTime(0.5)
    }

    func testRetiredItemDoesNotEndReplacementItemOrDelegate() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let retired = fixture.makeItem()
        let replacement = fixture.makeItem()
        let previousDelegate = fixture.recorder
        let currentDelegate = AudioEndOwnershipRecorder()
        try await fixture.install(retired, delegate: previousDelegate)
        try await fixture.install(replacement, delegate: currentDelegate)
        try await fixture.position(at: 0.5)
        XCTAssertEqual(previousDelegate.stopCalls, 1)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: retired)
        await fixture.drainOriginalMainDelivery()

        XCTAssertEqual(previousDelegate.endCalls, 0)
        XCTAssertEqual(currentDelegate.endCalls, 0)
        XCTAssertTrue(fixture.player.audioPlayer.currentItem === replacement)
        fixture.assertTime(0.5)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: replacement)
        await fixture.drainOriginalMainDelivery()
        try await fixture.waitForTime(0)
        XCTAssertEqual(previousDelegate.endCalls, 0)
        XCTAssertEqual(currentDelegate.endCalls, 1)
        XCTAssertEqual(currentDelegate.endDeliveryOnMain, [true])
    }

    func testNilAndNonItemNotificationsDoNotEndCurrentAudio() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let current = fixture.makeItem()
        try await fixture.install(current, delegate: fixture.recorder)
        try await fixture.position(at: 0.5)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: nil)
        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: NSObject())
        await fixture.drainOriginalMainDelivery()

        XCTAssertEqual(fixture.recorder.endCalls, 0)
        XCTAssertTrue(fixture.player.audioPlayer.currentItem === current)
        fixture.assertTime(0.5)
    }

    func testNotificationWithoutCurrentItemDoesNotNotifyDelegate() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let retired = fixture.makeItem()
        try await fixture.install(retired, delegate: fixture.recorder)
        fixture.player.setAudio(playerItem: nil, name: "", delegate: fixture.recorder)
        XCTAssertNil(fixture.player.audioPlayer.currentItem)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: retired)
        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: nil)
        await fixture.drainOriginalMainDelivery()

        XCTAssertEqual(fixture.recorder.endCalls, 0)
        XCTAssertNil(fixture.player.audioPlayer.currentItem)
    }

    func testBackgroundCurrentItemEndIsDeliveredOnMain() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let current = fixture.makeItem()
        try await fixture.install(current, delegate: fixture.recorder)
        try await fixture.position(at: 0.5)

        let thread = fixture.postEndOnBackgroundThread(item: current)
        try await fixture.waitForPostingThread(thread)
        await fixture.drainOriginalMainDelivery()
        try await fixture.waitForTime(0)

        XCTAssertTrue(thread.isFinished)
        XCTAssertEqual(fixture.recorder.endCalls, 1)
        XCTAssertEqual(fixture.recorder.endDeliveryOnMain, [true])
        XCTAssertTrue(fixture.player.audioPlayer.currentItem === current)
    }

    func testQueuedEndForRetiredItemDoesNotEndItsReplacement() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let retired = fixture.makeItem()
        let replacement = fixture.makeItem()
        let currentDelegate = AudioEndOwnershipRecorder()
        try await fixture.install(retired, delegate: fixture.recorder)
        try await fixture.position(at: 0.5)

        let thread = fixture.postEndOnBackgroundThread(item: retired)
        // Keep the actual main queue occupied only until the finite background
        // post returns. Replace the item before its queued main delivery runs.
        try fixture.waitForPostingThreadWithoutMainDelivery(thread)
        fixture.player.setAudio(playerItem: replacement, name: "הפריט הנוכחי", delegate: currentDelegate)
        await fixture.drainOriginalMainDelivery()
        try await fixture.waitUntilReady(replacement)

        XCTAssertTrue(thread.isFinished)
        XCTAssertTrue(fixture.player.audioPlayer.currentItem === replacement)
        XCTAssertEqual(fixture.recorder.endCalls, 0)
        XCTAssertEqual(currentDelegate.endCalls, 0)

        try await fixture.position(at: 0.5)
        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: replacement)
        await fixture.drainOriginalMainDelivery()
        try await fixture.waitForTime(0)
        XCTAssertEqual(currentDelegate.endCalls, 1)
        XCTAssertEqual(currentDelegate.endDeliveryOnMain, [true])
    }

    func testCurrentItemCanFinishAfterIgnoredForeignNotifications() async throws {
        let fixture = try AudioEndOwnershipFixture()
        defer { fixture.close() }
        let current = fixture.makeItem()
        try await fixture.install(current, delegate: fixture.recorder)
        try await fixture.position(at: 0.5)
        let foreignItems = (0..<4).map { _ in fixture.makeItem() }

        for foreign in foreignItems {
            NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: foreign)
        }
        await fixture.drainOriginalMainDelivery()
        XCTAssertEqual(fixture.recorder.endCalls, 0)
        fixture.assertTime(0.5)

        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: current)
        await fixture.drainOriginalMainDelivery()
        try await fixture.waitForTime(0)
        XCTAssertEqual(fixture.recorder.endCalls, 1)
        XCTAssertEqual(fixture.recorder.endDeliveryOnMain, [true])
        XCTAssertTrue(fixture.player.audioPlayer.currentItem === current)
    }
}

@MainActor
private final class AudioEndOwnershipFixture {
    let player = AnytypeAudioPlayer()
    let recorder = AudioEndOwnershipRecorder()
    private let directory: URL
    private let audioURL: URL
    private var closed = false

    init() throws {
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("AnytypeAudioEndOwnership-\(UUID().uuidString)", isDirectory: true)
        audioURL = directory.appendingPathComponent("original-notification-input.wav")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let wave = Self.silentPCM()
        XCTAssertEqual(wave.count, 16_044)
        try wave.write(to: audioURL)
    }

    func makeItem() -> AVPlayerItem {
        AVPlayerItem(url: audioURL)
    }

    func install(_ item: AVPlayerItem, delegate: AudioEndOwnershipRecorder) async throws {
        player.setAudio(playerItem: item, name: "מקור אודיו מקומי", delegate: delegate)
        try await waitUntilReady(item)
        XCTAssertTrue(player.audioPlayer.currentItem === item)
    }

    func waitUntilReady(_ item: AVPlayerItem) async throws {
        for _ in 0..<500 {
            if item.status == .readyToPlay { return }
            if item.status == .failed {
                XCTFail("The original AVPlayerItem failed to load the real local PCM input: \(String(describing: item.error))")
                throw AudioEndOwnershipFailure.originalItemNotReady
            }
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTFail("The original AVPlayerItem did not become ready within the finite fixture deadline")
        throw AudioEndOwnershipFailure.originalItemNotReady
    }

    func position(at seconds: Double) async throws {
        player.audioPlayer.seek(
            to: CMTime(seconds: seconds, preferredTimescale: 8_000),
            toleranceBefore: .zero,
            toleranceAfter: .zero,
            completionHandler: { _ in }
        )
        try await waitForTime(seconds)
    }

    func waitForTime(_ expected: Double) async throws {
        for _ in 0..<500 {
            let actual = player.audioPlayer.currentTime().seconds
            if actual.isFinite, abs(actual - expected) < 0.02 { return }
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTFail("The original AVPlayer did not reach the expected seek position \(expected)")
        throw AudioEndOwnershipFailure.originalSeekDidNotFinish
    }

    func assertTime(_ expected: Double, file: StaticString = #filePath, line: UInt = #line) {
        let actual = player.audioPlayer.currentTime().seconds
        XCTAssertTrue(actual.isFinite, file: file, line: line)
        XCTAssertEqual(actual, expected, accuracy: 0.02, file: file, line: line)
    }

    func drainOriginalMainDelivery() async {
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            DispatchQueue.main.async {
                continuation.resume()
            }
        }
    }

    func postEndOnBackgroundThread(item: AVPlayerItem) -> Thread {
        let thread = Thread(
            target: AudioEndOwnershipNotificationPoster(),
            selector: #selector(AudioEndOwnershipNotificationPoster.post(_:)),
            object: item
        )
        thread.name = "AnytypeAudioEndOwnershipFixture"
        thread.start()
        return thread
    }

    func waitForPostingThread(_ thread: Thread) async throws {
        for _ in 0..<200 {
            if thread.isFinished { return }
            try await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTFail("The finite original NotificationCenter background post did not finish")
        throw AudioEndOwnershipFailure.notificationPostDidNotFinish
    }

    func waitForPostingThreadWithoutMainDelivery(_ thread: Thread) throws {
        let deadline = Date().addingTimeInterval(2)
        while !thread.isFinished, Date() < deadline {
            Thread.sleep(forTimeInterval: 0.001)
        }
        guard thread.isFinished else {
            XCTFail("The finite background notification post did not return before main-queue delivery")
            throw AudioEndOwnershipFailure.notificationPostDidNotFinish
        }
    }

    func close() {
        guard !closed else { return }
        closed = true
        player.delegate = nil
        player.audioPlayer.pause()
        player.setAudio(playerItem: nil, name: "", delegate: recorder)
        player.delegate = nil
        try? FileManager.default.removeItem(at: directory)
    }

    private static func silentPCM() -> Data {
        let sampleRate = 8_000
        let dataBytes = sampleRate * 2
        var data = Data()
        func append(_ value: Int, bytes: Int) {
            for index in 0..<bytes {
                data.append(UInt8(truncatingIfNeeded: value >> (8 * index)))
            }
        }
        data.append(contentsOf: "RIFF".utf8)
        append(36 + dataBytes, bytes: 4)
        data.append(contentsOf: "WAVEfmt ".utf8)
        append(16, bytes: 4)
        append(1, bytes: 2)
        append(1, bytes: 2)
        append(sampleRate, bytes: 4)
        append(sampleRate * 2, bytes: 4)
        append(2, bytes: 2)
        append(16, bytes: 2)
        data.append(contentsOf: "data".utf8)
        append(dataBytes, bytes: 4)
        data.append(Data(repeating: 0, count: dataBytes))
        return data
    }
}

@MainActor
private final class AudioEndOwnershipRecorder: AnytypeAudioPlayerDelegate {
    private(set) var endCalls = 0
    private(set) var stopCalls = 0
    private(set) var endDeliveryOnMain: [Bool] = []

    func playerReadyToPlay(duration: Double) {}
    func playerReadyToResumeAfterInterruption() {}
    func playerInterrupted() {}
    func playerItemDidPlayToEndTime() {
        endCalls += 1
        endDeliveryOnMain.append(Thread.isMainThread)
    }
    func trackTimeDidChange(timeInSeconds: Double) {}
    func stopPlaying() { stopCalls += 1 }
}

private final class AudioEndOwnershipNotificationPoster: NSObject {
    @objc func post(_ item: Any?) {
        NotificationCenter.default.post(name: .AVPlayerItemDidPlayToEndTime, object: item)
    }
}

private enum AudioEndOwnershipFailure: Error {
    case originalItemNotReady
    case originalSeekDidNotFinish
    case notificationPostDidNotFinish
}
