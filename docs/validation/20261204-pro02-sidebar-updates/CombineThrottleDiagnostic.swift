import Foundation
import Combine

// Operator diagnostic only. These opaque labels describe the native producer's
// observed event ordering; they are not BaseDocumentUpdate, an App document, or
// a substitute Core model. The original App regression remains a separate gate.
// Both subscriptions use Apple's Combine, DispatchQueue.main delivery, and the
// original RunLoop.main / 80 ms / latest:true throttle without altered timing.
@MainActor
private final class Diagnostic {
    private enum Signal: String, Codable, Sendable {
        case general, block, syncStatus
    }

    private struct Observation: Codable {
        let signals: [Signal]
        let seconds: Double
    }

    private let subject = PassthroughSubject<[Signal], Never>()
    private var subscriptions = Set<AnyCancellable>()
    private let started = ProcessInfo.processInfo.systemUptime
    private var sent: [Observation] = []
    private var currentReceived: [Observation] = []
    private var reorderedReceived: [Observation] = []
    private var currentOutput: [Observation] = []
    private var reorderedOutput: [Observation] = []
    private var firstOutput: Double?
    private var pendingPairEnqueued = false

    private func observation(_ signals: [Signal]) -> Observation {
        .init(signals: signals, seconds: ProcessInfo.processInfo.systemUptime - started)
    }

    private func send(_ signals: [Signal]) {
        sent.append(observation(signals))
        subject.send(signals)
    }

    private func enqueueAfterSeedCallbacks() {
        guard !pendingPairEnqueued,
              currentOutput.first?.signals == [.general],
              reorderedOutput.first?.signals == [.general] else { return }
        pendingPairEnqueued = true
        // Both real throttle windows must exist before the pending sequence.
        // Enqueue one next main-queue block so neither sink emits reentrantly.
        // No diagnostic delay timers are needed; measured arrival must still
        // satisfy the original unchanged 80 ms window in both subscriptions.
        DispatchQueue.main.async { [self] in
            send([.block])
            send([.syncStatus])
        }
    }

    func run() throws -> Data {
        let relevant: ([Signal]) -> Bool = { $0.contains { $0 != .syncStatus } }

        // The current consumer's ordering: an unrelated pending array can
        // replace a significant array before the downstream predicate runs.
        subject.receive(on: DispatchQueue.main)
            .handleEvents(receiveOutput: { [self] in currentReceived.append(observation($0)) })
            .throttle(for: .milliseconds(80), scheduler: RunLoop.main, latest: true)
            .filter(relevant)
            .sink { [self] signals in
                let value = observation(signals)
                currentOutput.append(value)
                if firstOutput == nil { firstOutput = value.seconds }
                enqueueAfterSeedCallbacks()
            }
            .store(in: &subscriptions)

        // Proposed operator ordering, with the same source and unchanged
        // scheduling, interval and latest setting. This is not App acceptance.
        subject.receive(on: DispatchQueue.main)
            .handleEvents(receiveOutput: { [self] in reorderedReceived.append(observation($0)) })
            .filter(relevant)
            .throttle(for: .milliseconds(80), scheduler: RunLoop.main, latest: true)
            .sink { [self] signals in
                reorderedOutput.append(observation(signals))
                enqueueAfterSeedCallbacks()
            }
            .store(in: &subscriptions)

        send([.general])
        RunLoop.main.run(until: Date().addingTimeInterval(0.35))
        subscriptions.removeAll()

        let receivedWithinOriginalWindow: Bool
        if let firstOutput,
           let significant = currentReceived.first(where: { $0.signals == [.block] }),
           let status = currentReceived.first(where: { $0.signals == [.syncStatus] }),
           let reorderedFirst = reorderedOutput.first?.seconds,
           let reorderedSignificant = reorderedReceived.first(where: { $0.signals == [.block] }),
           let reorderedStatus = reorderedReceived.first(where: { $0.signals == [.syncStatus] }) {
            receivedWithinOriginalWindow =
                significant.seconds > firstOutput && status.seconds > significant.seconds &&
                status.seconds < firstOutput + 0.080 &&
                reorderedSignificant.seconds > reorderedFirst &&
                reorderedStatus.seconds > reorderedSignificant.seconds &&
                reorderedStatus.seconds < reorderedFirst + 0.080
        } else {
            receivedWithinOriginalWindow = false
        }
        let currentLostPendingUpdate = currentOutput.map(\.signals) == [[.general]]
        let reorderedRetainedPendingUpdate = reorderedOutput.map(\.signals) == [[.general], [.block]]
        let result = receivedWithinOriginalWindow
            ? (currentLostPendingUpdate && reorderedRetainedPendingUpdate ? "REPRODUCED" : "NOT_REPRODUCED")
            : "INCONCLUSIVE_TIMING"

        struct Receipt: Encodable {
            let scope: String
            let result: String
            let intervalMilliseconds: Int
            let latest: Bool
            let sent: [Observation]
            let currentReceived: [Observation]
            let reorderedReceived: [Observation]
            let currentOutput: [Observation]
            let reorderedOutput: [Observation]
            let receivedWithinOriginalWindow: Bool
            let currentLostPendingUpdate: Bool
            let reorderedRetainedPendingUpdate: Bool
        }
        let receipt = Receipt(
            scope: "Real Apple Combine operator diagnostic; opaque labels, no App/native document or mounted UI acceptance",
            result: result, intervalMilliseconds: 80, latest: true,
            sent: sent, currentReceived: currentReceived, reorderedReceived: reorderedReceived,
            currentOutput: currentOutput, reorderedOutput: reorderedOutput,
            receivedWithinOriginalWindow: receivedWithinOriginalWindow,
            currentLostPendingUpdate: currentLostPendingUpdate,
            reorderedRetainedPendingUpdate: reorderedRetainedPendingUpdate)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return try encoder.encode(receipt)
    }
}

@main
private struct Main {
    @MainActor
    static func main() throws {
        let result = try Diagnostic().run()
        FileHandle.standardOutput.write(result)
        FileHandle.standardOutput.write(Data([0x0A]))
    }
}
