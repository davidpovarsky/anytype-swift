# Original async sequence publisher: demand and subscription lifecycle

Date: 2026-12-04. Asana: https://app.asana.com/0/0/1221155557693272.
Owner: completion-engine-6537eafe9cf646db8af3f54096e523ea; conversation conv-f3d749a0fdc446039333e82411318dfe.
Branch: `pinkha/completion-publisher-20261204`.
Base: `9aaf4823e9d2687dad8ce21254e47aaf404ce616`.

## Implemented repair

The original bridge launched its detached producer from the subscription initializer, ignored `request(_ :)`, discarded demand returned by the subscriber, and forwarded every upstream value. The native baseline observed `subscription, value:1, value:2, finished` before any demand. This violates the original Combine contract; see Apple's [subscriber and back pressure documentation](https://developer.apple.com/documentation/combine/processing-published-elements-with-subscribers) and [Subscription contract](https://developer.apple.com/documentation/combine/subscription).

The same original publisher and private subscription now:

- Complete the subscription handshake before activating the producer.
- Account for finite, unlimited, explicit additive and returned demand. Only a delivered value consumes demand.
- Retain at most one prefetched value in the existing worker's local variable until demand arrives or cancellation occurs. It is never overwritten. Pulling that single next result also discovers terminal nil/error without requiring an artificial extra request after the last value.
- Serialize value/terminal delivery with request and cancellation. The state lock is recursive because a downstream callback may synchronously request or cancel. Every asynchronous wait remains outside the lock, and detached demand continuations are resumed after leaving state mutation.
- Detach the task, waiter, subscriber and stored upstream on cancellation. Cancellation wakes a pending demand wait and requests cancellation of a pending upstream read. A subscriber and its subscription can be released after either cancellation or completion.
- Keep the worker's reference to the subscription weak outside a demand wait; cancellation resumes that wait. No new worker-to-subscription retain cycle persists after cancellation.

The public API and original AsyncThrottle implementation are unchanged. This is the existing native Combine bridge, with no replacement publisher module, engine, SDK, dependency or manifest.

## Source and ownership

Exactly one original product file and one new test file are changed:

- `Modules/AsyncTools/Sources/AsyncTools/AsyncToPublisher.swift`
- `Modules/AsyncTools/Tests/AsyncToolsTests/AsyncSequencePublisherTests.swift`

The original product blob `8f9f056b25e5d9ba0e6202921517fecdad26d5a6` is identical at base9aaf and official upstream develop `7f4faf14b1d14274564a182c223d408527ce028f`. The last original change was `4a98a6b495e6756210aafd6508ce33675f3d50a6` on2025-09-23; no newer upstream implementation was available in that qualified source.

Ownership was refreshed at04:29:46–04:29:52UTC across Asana QL-05, Heartbeat, exact Git paths and actual processes. The active FINAL02 Mac source had advanced to the same9aaf with clean candidate paths. FINAL04core, FINAL03domain and the checked Pinkha PRO02 source tree retained the unchanged original leaf. Both hosts had zero matching publisher/private-package processes. Root reserved this exact leaf; existing original Foundation/SSE/SDK/Journal, TaskStream and AsyncUpdateStream work was excluded. Details are retained in `ownership-before.json`.

This UPSTREAM_OWNED repair is covered by standing owner authorization. The coordinator owns the bounded upstream provenance-map addition; this leaf does not modify the shared map.

## Actual native evidence

The complete original AsyncTools package compiled and ran on Mac2: Apple Swift6.4 (swiftlang-6.4.0.34.1), Xcode27.0 (27A266a), macOS27.0 (26A428), arm64. No product sources or dependency manifest were pruned. The private source forest, scratch directory and cache belong to this worker.

| Phase | Result | Raw evidence |
| --- | --- | --- |
| Original implementation | One method ran and failed with five assertions, actual exit1, no timeout | `native/original-publisher-demand.log` and receipt |
| Fixed implementation under Thread Sanitizer | Seven methods / eight cases passed, zero failures, actual exit0, no timeout | `native/fixed-publisher-tsan.log` and receipt |

The five baseline assertions describe one demonstrated demand/lifecycle defect and the tested pull boundary; they are not five independent bug claims. No fixture or test correction was needed in this lane.

The fixed native cases cover:

1. No values before demand, one retained prefetched element, and a pause between finite requests.
2. Separate explicit finite requests adding together.
3. Returned demand adding to a reentrant request from the same value callback.
4. Reentrant cancellation excluding further values and completion.
5. Cancellation while awaiting a value and while awaiting demand, including weak subscriber/subscription release (two cases).
6. Error completion exactly once after the final demanded value.
7. Empty completion without demand and subscriber/subscription release.

The fixed binary was independently verified with otool/nm to link the real Thread Sanitizer runtime and contain read/write instrumentation; binary hashes and UUIDs are in `native/fixed-binary.json`. This validates the exercised scenarios, not arbitrary third-party subscriber behavior or a complete race audit.

Original job: `job_447a888add22`.
Fixed TSan job: `job_2837e8565f5b`.
Exact commands, toolchain, actual subprocess exits and timestamps are preserved. Sentinel wrapper success is not used as the test result.

## Closure and evidence reuse

All14 scoped source/test files and1,067 dependency files were unchanged during each executed phase. The generated standalone resolved file remained byte-identical: AsyncAlgorithms1.0.3 at `4c3ea81f81f0a25d0470188459c6d4bf20cf2f97`, Collections1.7.7 at `1fafba0208bc3daf47ecd707fc41d2f40c4337e7`.

The 1,067-file dependency manifest is reused from the already published755 packet, already present in this base. `dependency-reference.json` identifies the exact path, commit, blob and SHA256 `a923380033cf801c9b66fecab0c4f13e1ee34e22f432d0430c01bf7c8736da40`. Its complete content is not duplicated here. The native archive retains its original local copy, which the command receipts used for before/after verification.

| Item | SHA256 |
| --- | --- |
| Original product | `8e107e2246df95964ab50ab35c3c0ce16123db01b8928503cb840671c5d8129f` |
| Fixed product | `72e4c95551f7468abbd16e3728e8492ed520c0b2d634142885a0d386a7c4889f` |
| New test | `ad32d49880a9f0c7161484986dee26a52b5797f0ab727087344f17095eb28fb1` |
| Original raw failure | `993aed614bf280047b58966e2981dd2e0f28d25ffc0a49f7ac6126f731e4b388` |
| Fixed raw TSan result | `a1f2165459bfdae6c9b246cc0650e3e504e1b49d275566c8a67c82d7250eaadb` |
| Native archive | `d2f5d29ba7e3b0f4ca14569233134bac1029e957748405847754a8a686a2b8f6` |

Product replacement Git blob: `bd8829126c51ebed4f9ad88c3daf2373a4c270c7`.

## Acceptance boundary

This closes the demonstrated original publisher demand/lifecycle gap at the native package boundary. Earlier stream termination and history suites were reused without rerunning them. The bounded getter diagnostic remains a negative result with no getter change. Full iOS app, original editor, SDK/writer/Journal, broad QL-05 and release acceptance remain separate gates. No physical-device, full-app or TestFlight claim is made here.
